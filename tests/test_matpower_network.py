import unittest
from pathlib import Path

from pst_decomp.matpower_case import load_pglib_case
from pst_decomp.matpower_network import (
    MatpowerPSTCase,
    PSTDevice,
    branch_admittance,
    cycle_branch_indices,
    select_minimum_rating_cycle_branch,
)


CASE_PATH = Path("data/pglib/v23.07/pglib_opf_case5_pjm.m")


class MatpowerNetworkTests(unittest.TestCase):
    def test_capacity_rule_selects_case5_cycle_edge_without_optimum_information(self):
        case = load_pglib_case(CASE_PATH)

        cycle_indices = cycle_branch_indices(case)
        selected = select_minimum_rating_cycle_branch(case)

        self.assertEqual(cycle_indices, (0, 1, 2, 3, 4, 5))
        self.assertEqual(selected, 5)
        self.assertEqual(case.branches[selected].rate_a_mva, 240.0)

    def test_single_pst_is_zero_cost_and_changes_only_selected_branch_shift(self):
        case = load_pglib_case(CASE_PATH)
        study = MatpowerPSTCase(
            network=case,
            pst_devices=(PSTDevice(5, (-1, 0, 1), 1.0),),
        )

        self.assertEqual(study.tap_cost((-1,)), 0.0)
        self.assertEqual(study.branch_shift_deg(4, (-1,)), 0.0)
        self.assertEqual(study.branch_shift_deg(5, (-1,)), -1.0)
        self.assertEqual(study.branch_shift_deg(5, (0,)), 0.0)
        self.assertEqual(study.tap_vector_count, 3)

    def test_branch_admittance_obeys_matpower_transformer_convention(self):
        case = load_pglib_case(CASE_PATH)
        branch = case.branches[0]

        admittance = branch_admittance(branch, shift_deg=0.0)

        self.assertAlmostEqual(admittance.yft.real, admittance.ytf.real)
        self.assertAlmostEqual(admittance.yft.imag, admittance.ytf.imag)
        self.assertAlmostEqual(admittance.yff.real, admittance.ytt.real)
        self.assertAlmostEqual(admittance.yff.imag, admittance.ytt.imag)

    def test_rejects_pst_on_noncycle_or_outside_tap_domain(self):
        case = load_pglib_case(CASE_PATH)
        radialized = type(case)(
            **{
                **case.__dict__,
                "branches": case.branches[:4],
            }
        )

        with self.assertRaisesRegex(ValueError, "cycle"):
            MatpowerPSTCase(radialized, (PSTDevice(0, (-1, 0, 1), 1.0),))

        study = MatpowerPSTCase(case, (PSTDevice(5, (-1, 0, 1), 1.0),))
        with self.assertRaisesRegex(ValueError, "tap"):
            study.branch_shift_deg(5, (2,))


if __name__ == "__main__":
    unittest.main()
