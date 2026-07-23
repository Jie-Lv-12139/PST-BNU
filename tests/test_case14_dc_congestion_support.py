from __future__ import annotations

import unittest

from case14_dc_congestion_support import (
    solve_dc_opf,
    total_preserving_transfer,
)
from pst_decomp.case14_congestion_protocol import load_case14_network


class Case14DCCongestionSupportTests(unittest.TestCase):
    def setUp(self) -> None:
        self.case = load_case14_network()

    def test_base_dc_solution_is_balanced_and_within_limits(self):
        solution = solve_dc_opf(self.case, (1.0,) * len(self.case.buses))

        self.assertEqual(solution.status, "OPTIMAL")
        self.assertLess(solution.balance_residual_mw, 1e-7)
        self.assertLessEqual(solution.maximum_loading_ratio, 1.0 + 1e-9)
        self.assertAlmostEqual(
            sum(solution.generation_mw),
            sum(bus.pd_mw for bus in self.case.buses),
            places=7,
        )

    def test_total_preserving_transfer_and_pst_bounds(self):
        factors = total_preserving_transfer(
            self.case,
            recipient_buses=(5, 6, 9, 10, 11, 12, 13, 14),
            transfer_share=0.2,
        )
        base_total = sum(bus.pd_mw for bus in self.case.buses)
        shifted_total = sum(
            bus.pd_mw * factors[index]
            for index, bus in enumerate(self.case.buses)
        )
        self.assertAlmostEqual(base_total, shifted_total, places=9)

        solution = solve_dc_opf(
            self.case,
            factors,
            phase_bounds_deg={0: (-15.0, 15.0), 1: (-15.0, 15.0)},
        )
        self.assertEqual(solution.status, "OPTIMAL")
        self.assertTrue(all(
            -15.0 - 1e-8 <= shift <= 15.0 + 1e-8
            for _branch, shift in solution.pst_shift_deg
        ))

    def test_registered_active_congestion_direction_restores_dc_feasibility(self):
        base = total_preserving_transfer(
            self.case,
            recipient_buses=(5, 6, 11, 12, 13, 14),
            transfer_share=0.575,
        )
        factors = tuple(1.3 * value for value in base)
        zero = solve_dc_opf(self.case, factors)
        far = solve_dc_opf(
            self.case,
            factors,
            phase_bounds_deg={
                0: (15.0, 15.0),
                1: (15.0, 15.0),
                2: (15.0, 15.0),
                7: (-2.5, -2.5),
            },
        )

        self.assertEqual(zero.status, "INFEASIBLE")
        self.assertEqual(far.status, "OPTIMAL")
        self.assertLessEqual(far.maximum_loading_ratio, 1.0 + 1e-9)

    def test_interior_boundary_far_tap_reliefs_dc_loading(self):
        base = total_preserving_transfer(
            self.case,
            recipient_buses=(9, 10, 11, 12, 13, 14),
            transfer_share=0.7,
        )
        factors = tuple(1.1 * value for value in base)
        zero = solve_dc_opf(self.case, factors)
        far = solve_dc_opf(
            self.case,
            factors,
            phase_bounds_deg={
                0: (10.0, 10.0),
                1: (15.0, 15.0),
                4: (15.0, 15.0),
                8: (2.5, 2.5),
            },
        )

        self.assertEqual(zero.status, "OPTIMAL")
        self.assertEqual(far.status, "OPTIMAL")
        self.assertGreaterEqual(zero.maximum_loading_ratio, 0.9)
        self.assertGreaterEqual(
            zero.maximum_loading_ratio - far.maximum_loading_ratio,
            0.03,
        )


if __name__ == "__main__":
    unittest.main()
