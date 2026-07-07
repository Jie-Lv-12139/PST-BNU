import unittest

from pst_decomp.ring_ac_pst import RingACCase, solve_ring_fixed_tap
from pst_decomp.ring_socp_node import (
    SOLVED_STATUSES,
    build_ring_root_bounds,
    ring_ac_lifted_objective,
    solve_ring_socp_node,
)


class RingSolverBackedSpatialBNBTests(unittest.TestCase):
    def test_fixed_tap_socp_node_solves_below_ac_upper_bound(self):
        case = RingACCase.sample()
        bounds = build_ring_root_bounds(case)
        ac_upper = ring_ac_lifted_objective(case, solve_ring_fixed_tap(case, -1))

        node = solve_ring_socp_node(case, -1, bounds)

        self.assertIn(node.solver_status, SOLVED_STATUSES)
        self.assertLessEqual(node.objective_value, ac_upper + 1e-7)
        self.assertIn(node.solver_name, {"GUROBI", "CLARABEL"})
        self.assertEqual(node.branch_count, 3)
        self.assertGreaterEqual(node.max_angle_residual, 0.0)


if __name__ == "__main__":
    unittest.main()
