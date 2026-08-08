from __future__ import annotations

import math
import unittest

import cvxpy as cp
import numpy as np

from pst_decomp.jabr_oa import (
    angle_link_tangent_value,
    integer_no_good_constraint,
    rank_one_tangent_value,
)
from pst_decomp.pglib_case5_benchmark import build_case5_publication_study


class JabrOATests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.study = build_case5_publication_study(tap_values=(-1, 0, 1))

    def test_rank_and_angle_linearizations_are_exact_at_anchor(self):
        magnitude_left = 1.03
        magnitude_right = 0.98
        angle = math.radians(7.0)
        c_value = magnitude_left * magnitude_right * math.cos(angle)
        s_value = magnitude_left * magnitude_right * math.sin(angle)
        rank_anchor = (
            magnitude_left**2,
            magnitude_right**2,
            c_value,
            s_value,
        )
        angle_anchor = (c_value, s_value, angle)
        self.assertAlmostEqual(
            rank_one_tangent_value(rank_anchor, rank_anchor),
            0.0,
            places=12,
        )
        self.assertAlmostEqual(
            angle_link_tangent_value(angle_anchor, angle_anchor),
            0.0,
            places=12,
        )

    def test_integer_cut_excludes_only_the_registered_complete_tap(self):
        selector = cp.Variable(self.study.selector_layout.width)
        cut = integer_no_good_constraint(self.study, selector, (0,))
        selector.value = np.asarray(self.study.selector_layout.encode((0,)))
        self.assertGreater(float(cut.violation()), 0.9)
        selector.value = np.asarray(self.study.selector_layout.encode((1,)))
        self.assertLess(float(cut.violation()), 1e-12)


if __name__ == "__main__":
    unittest.main()
