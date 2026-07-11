import unittest

from pst_decomp.ring_ac_pst import RingACCase, RingBranch
from pst_decomp.ring_cycle_topology import (
    find_ring_cycle_basis,
    find_ring_sdp_cycles,
    select_ring_cycles,
)


def _chorded_four_bus_case(*, cycle_family_mode: str) -> RingACCase:
    return RingACCase(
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
        cycle_family_mode=cycle_family_mode,
    )


class RingCycleTopologyTests(unittest.TestCase):
    def test_cycle_basis_has_cyclomatic_count_not_all_simple_count(self):
        case = _chorded_four_bus_case(cycle_family_mode="cycle_basis")

        basis = find_ring_cycle_basis(case)
        all_simple = find_ring_sdp_cycles(case)

        self.assertEqual(len(basis), case.branch_count - case.bus_count + 1)
        self.assertEqual(len(basis), 2)
        self.assertEqual(len(all_simple), 3)
        self.assertEqual({len(cycle.cycle) for cycle in basis}, {3, 4})
        self.assertTrue(
            all(
                len(cycle.cycle)
                == len(cycle.branch_indices)
                == len(cycle.s_signs)
                for cycle in basis
            )
        )

    def test_selected_cycle_family_obeys_case_mode(self):
        basis_case = _chorded_four_bus_case(cycle_family_mode="cycle_basis")
        all_simple_case = _chorded_four_bus_case(cycle_family_mode="all_simple")

        self.assertEqual(len(select_ring_cycles(basis_case)), 2)
        self.assertEqual(len(select_ring_cycles(all_simple_case)), 3)

    def test_cycle_basis_scales_linearly_with_independent_chords(self):
        bus_count = 24
        branches = tuple(
            RingBranch(idx, idx + 1, 0.01, 0.10, idx == 0)
            for idx in range(bus_count - 1)
        ) + tuple(
            RingBranch(idx, idx + 2, 0.015, 0.12)
            for idx in range(0, bus_count - 2, 2)
        )
        case = RingACCase(
            branches=branches,
            pq_loads=tuple((0.0, 0.0) for _ in range(bus_count)),
            tap_values=(-1, 0, 1),
            step_deg=0.2,
            tap_weight=0.0,
            loss_weight=1.0,
            angle_weight=0.1,
            voltage_weight=0.1,
            initial_values=tuple(0.0 for _ in range(bus_count - 1))
            + tuple(1.0 for _ in range(bus_count - 1)),
            cycle_family_mode="cycle_basis",
        )

        basis = select_ring_cycles(case)

        self.assertEqual(len(basis), case.branch_count - case.bus_count + 1)
        self.assertTrue(all(len(cycle.cycle) == 3 for cycle in basis))


if __name__ == "__main__":
    unittest.main()
