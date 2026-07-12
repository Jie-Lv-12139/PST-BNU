import itertools
import math
import unittest
from dataclasses import FrozenInstanceError
from pathlib import Path
from unittest.mock import PropertyMock, patch

from pst_decomp.matpower_case import load_pglib_case
from pst_decomp.matpower_network import (
    MatpowerPSTCase,
    PSTDevice,
    PSTSelectorLayout,
)


CASE_PATH = Path("data/pglib/v23.07/pglib_opf_case5_pjm.m")


class PSTSelectorLayoutTests(unittest.TestCase):
    def test_heterogeneous_blocks_are_a_bijection_on_small_cartesian_audit(self):
        layout = PSTSelectorLayout(((-1, 0, 1), (2, 4), (7,)))
        tap_vectors = tuple(itertools.product(*layout.tap_values_by_device))

        selectors = tuple(layout.encode(taps) for taps in tap_vectors)

        self.assertEqual(layout.block_sizes, (3, 2, 1))
        self.assertEqual(layout.width, 6)
        self.assertEqual(layout.cartesian_point_count, 6)
        self.assertEqual(len(set(selectors)), len(tap_vectors))
        for taps, selector in zip(tap_vectors, selectors):
            self.assertEqual(layout.decode(selector), taps)
            self.assertTrue(
                all(sum(selector[layout.block_slice(i)]) == 1 for i in range(3))
            )

    def test_block_slices_local_and_selected_indices_share_one_layout(self):
        layout = PSTSelectorLayout(((-1, 0, 1), (2, 4), (7,)))

        self.assertEqual(layout.block_slice(0), slice(0, 3))
        self.assertEqual(layout.block_slice(1), slice(3, 5))
        self.assertEqual(layout.block_slice(2), slice(5, 6))
        self.assertEqual(layout.local_index(1, 4), 1)
        self.assertEqual(layout.selected_indices((0, 4, 7)), (1, 4, 5))
        self.assertEqual(layout.encode((0, 4, 7)), (0, 1, 0, 0, 1, 1))

        with self.assertRaisesRegex(ValueError, "device"):
            layout.block_slice(-1)
        with self.assertRaisesRegex(ValueError, "tap"):
            layout.local_index(1, 3)

    def test_layout_rejects_empty_duplicate_and_noninteger_domains(self):
        invalid_domains = (
            (),
            ((),),
            ((0, 0),),
            ((0, 1.5),),
            ((0, math.inf),),
            ((False, 0),),
        )

        for domain in invalid_domains:
            with self.subTest(domain=domain):
                with self.assertRaises(ValueError):
                    PSTSelectorLayout(domain)

        layout = PSTSelectorLayout(((0,),))
        with self.assertRaises(FrozenInstanceError):
            layout.tap_values_by_device = ((1,),)

    def test_encode_rejects_invalid_tap_vectors_without_mutating_inputs(self):
        layout = PSTSelectorLayout(((-1, 0, 1), (2, 4)))
        taps = [0, 4]

        self.assertEqual(layout.encode(taps), (0, 1, 0, 0, 1))
        self.assertEqual(taps, [0, 4])
        with self.assertRaisesRegex(ValueError, "width"):
            layout.encode((0,))
        with self.assertRaisesRegex(ValueError, "tap"):
            layout.encode((2, 4))

    def test_decode_validates_width_finiteness_bounds_and_one_hot_integrality(self):
        layout = PSTSelectorLayout(((-1, 0, 1), (2, 4)))
        invalid_selectors = (
            ((1.0, 0.0, 0.0, 1.0), "width"),
            ((math.nan, 0.0, 0.0, 1.0, 0.0), "finite"),
            ((math.inf, 0.0, 0.0, 1.0, 0.0), "finite"),
            ((0.5, 0.5, 0.0, 1.0, 0.0), "integral"),
            ((1.0001, 0.0, 0.0, 1.0, 0.0), r"\[0, 1\]"),
            ((0.0, 0.0, 0.0, 1.0, 0.0), "one-hot"),
            ((1.0, 1.0, 0.0, 1.0, 0.0), "one-hot"),
        )

        for selector, message in invalid_selectors:
            with self.subTest(selector=selector):
                with self.assertRaisesRegex(ValueError, message):
                    layout.decode(selector)

        selector = [1.0 + 5e-8, -5e-8, 0.0, 0.0, 1.0]
        self.assertEqual(layout.decode(selector), (-1, 4))
        self.assertEqual(selector, [1.0 + 5e-8, -5e-8, 0.0, 0.0, 1.0])
        for tolerance in (-1.0, math.nan, math.inf):
            with self.subTest(tolerance=tolerance):
                with self.assertRaisesRegex(ValueError, "tolerance"):
                    layout.decode((1, 0, 0, 1, 0), tolerance=tolerance)

    def test_four_by_thirteen_layout_scales_analytically(self):
        case = load_pglib_case(CASE_PATH)
        tap_domain = tuple(range(-6, 7))
        study = MatpowerPSTCase(
            network=case,
            pst_devices=tuple(
                PSTDevice(branch_index, tap_domain, 1.0)
                for branch_index in range(4)
            ),
        )

        layout = study.selector_layout

        self.assertEqual(layout.tap_values_by_device, (tap_domain,) * 4)
        self.assertEqual(layout.width, 52)
        self.assertEqual(layout.cartesian_point_count, 28_561)
        with patch.object(MatpowerPSTCase, "tap_vectors", side_effect=AssertionError):
            self.assertEqual(study.tap_vector_count, 28_561)
        with patch.object(
            PSTSelectorLayout,
            "cartesian_point_count",
            new_callable=PropertyMock,
            return_value=97,
        ):
            self.assertEqual(study.tap_vector_count, 97)


if __name__ == "__main__":
    unittest.main()
