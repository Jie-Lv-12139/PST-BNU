import unittest

from pst_decomp.ring_ac_pst import RingACCase, solve_ring_fixed_tap
from pst_decomp.ring_socp_node import (
    SOLVED_STATUSES,
    build_ring_root_bounds,
    ring_ac_lifted_objective,
    solve_ring_socp_node,
)
from pst_decomp.ring_spatial_bnb import solve_ring_fixed_tap_spatial_bnb
from pst_decomp.ring_two_stage_decomposition import (
    render_ring_two_stage_pst_report,
    solve_ring_two_stage_pst,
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

    def test_spatial_branching_splits_when_angle_residual_is_open(self):
        case = RingACCase.sample()
        result = solve_ring_fixed_tap_spatial_bnb(
            case,
            -1,
            max_nodes=8,
            gap_tolerance=1e-3,
        )

        self.assertGreater(result.solved_node_count, 1)
        self.assertEqual(result.coverage.status, "PASS")
        self.assertLessEqual(result.upper_bound - result.lower_bound, 1e-3)

    def test_two_stage_master_selects_nonzero_pst_on_ring(self):
        result = solve_ring_two_stage_pst(case=RingACCase.sample(), max_nodes_per_tap=12)

        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.best_tap, -1)
        self.assertTrue(result.zero_tap_feasible)
        self.assertGreater(result.zero_tap_objective, result.objective_value)
        self.assertTrue(result.pst_on_ring)

    def test_report_names_solver_backed_status_and_dual_limit(self):
        result = solve_ring_two_stage_pst(case=RingACCase.sample(), max_nodes_per_tap=12)
        text = render_ring_two_stage_pst_report(result)

        self.assertIn("Status: PASS", text)
        self.assertIn("solver_backed_spatial_bnb", text)
        self.assertIn("best_tap: `-1`", text)
        self.assertIn("zero_tap_feasible: `True`", text)
        self.assertIn("dual_extraction_status", text)


if __name__ == "__main__":
    unittest.main()
