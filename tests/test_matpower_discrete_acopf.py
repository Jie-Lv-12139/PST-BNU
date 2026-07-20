import unittest
from pathlib import Path
from unittest.mock import patch

from pst_decomp.matpower_acopf import (
    MatpowerACOPFSolveOptions,
    solve_fixed_tap_acopf,
)
from pst_decomp.matpower_case import load_pglib_case
from pst_decomp.matpower_discrete_acopf import (
    FORMULATION_NAME,
    solve_discrete_tap_acopf,
)
from pst_decomp.matpower_network import MatpowerPSTCase, PSTDevice


CASE_PATH = Path("data/pglib/v23.07/pglib_opf_case5_pjm.m")


def build_case5_study() -> MatpowerPSTCase:
    return MatpowerPSTCase(
        network=load_pglib_case(CASE_PATH),
        pst_devices=(PSTDevice(5, (-1, 0, 1), 1.0),),
    )


def build_case5_two_pst_study() -> MatpowerPSTCase:
    return MatpowerPSTCase(
        network=load_pglib_case(CASE_PATH),
        pst_devices=(
            PSTDevice(5, (-1, 0, 1), 1.0),
            PSTDevice(2, (-1, 0, 1), 1.0),
        ),
    )


class MatpowerDiscreteACOPFTests(unittest.TestCase):
    def test_fixed_selector_matches_the_existing_exact_ac_model(self):
        study = build_case5_two_pst_study()
        options = MatpowerACOPFSolveOptions(threads=2)

        fixed = solve_fixed_tap_acopf(
            study,
            (-1, 1),
            time_limit_seconds=60.0,
            relative_gap_tolerance=1e-7,
            solve_options=options,
        )
        direct = solve_discrete_tap_acopf(
            study,
            time_limit_seconds=60.0,
            relative_gap_tolerance=1e-7,
            solve_options=options,
            fixed_tap_vector=(-1, 1),
        )

        self.assertEqual(direct.status, "OPTIMAL")
        self.assertEqual(direct.tap_vector, (-1, 1))
        self.assertAlmostEqual(direct.objective, fixed.objective, delta=1e-5)
        self.assertLessEqual(direct.max_power_balance_residual_mva, 1e-6)
        self.assertLessEqual(direct.max_limit_violation, 1e-6)
        self.assertLessEqual(direct.lower_bound, direct.objective + 1e-5)

    def test_direct_discrete_model_matches_exhaustive_b1_without_materializing_it(self):
        study = build_case5_study()
        options = MatpowerACOPFSolveOptions(bound_focus=True, threads=2)
        exhaustive = tuple(
            solve_fixed_tap_acopf(
                study,
                (tap,),
                time_limit_seconds=60.0,
                relative_gap_tolerance=1e-7,
                solve_options=MatpowerACOPFSolveOptions(threads=2),
            )
            for tap in (-1, 0, 1)
        )
        truth = min(exhaustive, key=lambda result: result.objective)

        with patch.object(
            MatpowerPSTCase,
            "tap_vectors",
            side_effect=AssertionError("Cartesian tap enumeration is forbidden"),
        ):
            direct = solve_discrete_tap_acopf(
                study,
                time_limit_seconds=60.0,
                relative_gap_tolerance=1e-7,
                solve_options=options,
            )

        self.assertEqual(direct.status, "OPTIMAL")
        self.assertEqual(direct.tap_vector, truth.tap_vector)
        self.assertAlmostEqual(direct.objective, truth.objective, delta=1e-5)
        self.assertLessEqual(direct.relative_gap, 1e-7)
        self.assertEqual(direct.binary_variable_count, 3)
        self.assertEqual(direct.cartesian_tap_count, 3)
        self.assertFalse(direct.cartesian_vectors_materialized)
        self.assertEqual(direct.formulation, FORMULATION_NAME)

    def test_input_contract_rejects_invalid_limits_and_fixed_taps(self):
        study = build_case5_study()

        with self.assertRaisesRegex(ValueError, "time limit"):
            solve_discrete_tap_acopf(study, time_limit_seconds=0.0)
        with self.assertRaisesRegex(ValueError, "outside the PST domain"):
            solve_discrete_tap_acopf(study, fixed_tap_vector=(2,))


if __name__ == "__main__":
    unittest.main()
