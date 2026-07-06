import math
import unittest
from pathlib import Path

from pst_decomp.spatial_branching import (
    SpatialBranchPoint,
    build_case54_spatial_branching_probe,
    render_spatial_branching_report,
    select_spatial_branch,
    split_spatial_bounds,
)


class SpatialBranchingTests(unittest.TestCase):
    def test_selects_largest_angle_residual_and_wider_margin_dimension(self):
        point = SpatialBranchPoint(1, 0.90, 0.10, math.atan2(0.10, 0.90) + 0.05)
        quiet = SpatialBranchPoint(2, 0.70, 0.20, math.atan2(0.20, 0.70) + 0.01)
        decision = select_spatial_branch(
            (quiet, point),
            {"cij_1": (0.0, 1.0), "sij_1": (-0.5, 0.5)},
            1e-4,
        )

        self.assertIsNotNone(decision)
        self.assertEqual(decision.branch_id, 1)
        self.assertEqual(decision.variable, "sij_1")
        self.assertAlmostEqual(decision.split_value, 0.10)

    def test_split_spatial_bounds_is_immutable(self):
        bounds = {"sij_1": (-0.5, 0.5)}
        point = SpatialBranchPoint(1, 0.9, 0.1, 0.2)
        decision = select_spatial_branch((point,), bounds, 1e-4)

        self.assertIsNotNone(decision)
        left, right = split_spatial_bounds(bounds, decision)

        self.assertEqual(bounds["sij_1"], (-0.5, 0.5))
        self.assertEqual(left["sij_1"][1], decision.split_value)
        self.assertEqual(right["sij_1"][0], decision.split_value)

    def test_returns_none_when_angle_residual_is_below_tolerance(self):
        point = SpatialBranchPoint(1, 0.9, 0.1, math.atan2(0.1, 0.9) + 1e-5)

        self.assertIsNone(select_spatial_branch((point,), {}, 1e-4))

    def test_case54_probe_report_is_partial_not_solver_proof(self):
        probe = build_case54_spatial_branching_probe(Path("data/54_nodes"))
        report = render_spatial_branching_report(probe)

        self.assertEqual(probe.status, "PASS")
        self.assertIsNotNone(probe.decision)
        self.assertIn("not a solver-backed branch-and-cut proof", report)


if __name__ == "__main__":
    unittest.main()
