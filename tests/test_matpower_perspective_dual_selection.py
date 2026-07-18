import itertools
import math
import unittest
from pathlib import Path
from unittest.mock import patch

from pst_decomp.matpower_case import load_pglib_case
from pst_decomp.matpower_kocuk import (
    build_matpower_root_bounds,
    solve_matpower_kocuk_node,
)
from pst_decomp.matpower_network import MatpowerPSTCase, PSTDevice
from pst_decomp.matpower_perspective import (
    solve_matpower_perspective_recourse_cut,
    solve_matpower_perspective_reference_cut,
)


CASE_PATH = Path("data/pglib/v23.07/pglib_opf_case5_pjm.m")


def build_two_pst_case5_study() -> MatpowerPSTCase:
    return MatpowerPSTCase(
        network=load_pglib_case(CASE_PATH),
        pst_devices=(
            PSTDevice(5, (-1, 0, 1), 1.0),
            PSTDevice(2, (-1, 0, 1), 1.0),
        ),
    )


class MatpowerPerspectiveDualSelectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.study = build_two_pst_case5_study()
        cls.layout = cls.study.selector_layout
        cls.bounds = build_matpower_root_bounds(cls.study)
        cls.anchor = cls.layout.encode((0, 0))
        cls.reference = cls.layout.encode((1, 1))
        with patch.object(
            MatpowerPSTCase,
            "tap_vectors",
            side_effect=AssertionError("dual selector enumerated tap vectors"),
        ):
            cls.bundle = solve_matpower_perspective_reference_cut(
                cls.study,
                cls.anchor,
                cls.reference,
                reference_id="pure_1_1",
                bounds=cls.bounds,
            )
        cls.truth = {
            taps: solve_matpower_kocuk_node(
                cls.study,
                taps,
                cls.bounds,
            ).lower_bound
            for taps in itertools.product((-1, 0, 1), repeat=2)
        }
        cls.uniform = tuple(
            1.0 / size
            for size in cls.layout.block_sizes
            for _ in range(size)
        )
        cls.uniform_recourse = solve_matpower_perspective_recourse_cut(
            cls.study,
            cls.uniform,
            bounds=cls.bounds,
        )

    def test_baseline_is_retained_alongside_reference_selected_cut(self):
        self.assertEqual(self.bundle.status, "PASS")
        self.assertEqual(len(self.bundle.cuts), 2)
        self.assertIs(self.bundle.cuts[0], self.bundle.baseline_cut)
        self.assertIs(self.bundle.cuts[1], self.bundle.selected_cut)
        self.assertEqual(
            self.bundle.selected_cut.selection_mode,
            "kkt_optimal_face_reference",
        )
        self.assertEqual(self.bundle.selected_cut.reference_id, "pure_1_1")

    def test_selected_dual_matches_anchor_face_and_passes_residual_audit(self):
        selection = self.bundle.selection
        self.assertTrue(selection.success)
        self.assertIn(selection.solver_status, {"optimal", "optimal_inaccurate"})
        self.assertIn(
            selection.min_linf_solver_status,
            {"optimal", "optimal_inaccurate"},
        )
        self.assertTrue(math.isfinite(selection.min_linf_value))
        self.assertLess(selection.stationarity_residual, 1e-6)
        self.assertLess(selection.cone_residual, 1e-6)
        self.assertAlmostEqual(
            selection.source_canonical_support,
            selection.source_dual_objective,
            delta=2e-4,
        )
        self.assertLess(
            abs(
                selection.raw_anchor_support
                - self.bundle.baseline_cut.primal_objective
            ),
            5e-3,
        )

    def test_reference_selection_lifts_an_unvisited_tap_by_orders_of_magnitude(self):
        baseline = self.bundle.baseline_cut.value(self.reference)
        selected = self.bundle.selected_cut.value(self.reference)
        self.assertGreater(selected - baseline, 1e5)
        self.assertAlmostEqual(
            selected - baseline,
            self.bundle.selection.reference_improvement,
            delta=1e-6,
        )

    def test_selected_cut_is_valid_at_every_pure_tap_without_enumerating_to_build_it(self):
        for taps, truth in self.truth.items():
            with self.subTest(taps=taps):
                value = self.bundle.selected_cut.value(
                    self.layout.encode(taps)
                )
                self.assertLessEqual(value, truth + 5e-4)

    def test_selected_cut_is_valid_at_fractional_product_simplex_core(self):
        selected = self.bundle.selected_cut.value(self.uniform)
        self.assertLessEqual(
            selected,
            self.uniform_recourse.primal_objective + 5e-4,
        )


if __name__ == "__main__":
    unittest.main()
