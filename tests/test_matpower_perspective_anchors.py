import unittest

from pst_decomp.matpower_network import PSTSelectorLayout
from pst_decomp.matpower_perspective_anchors import (
    factorized_perspective_anchors,
)


class FactorizedPerspectiveAnchorTests(unittest.TestCase):
    def test_second_order_is_polynomial_and_contains_no_pure_point(self):
        layout = PSTSelectorLayout((
            (-1, 0, 1),
            (-1, 0, 1),
            (-1, 0, 1),
            (-1, 0, 1),
        ))

        anchors = factorized_perspective_anchors(
            layout,
            0.9,
            max_interaction_order=2,
        )

        self.assertEqual(len(anchors), 1 + 4 * 3 + 6 * 3 * 3)
        self.assertEqual(len(frozenset(anchors)), len(anchors))
        for anchor in anchors:
            self.assertTrue(all(0.0 < value < 1.0 for value in anchor))
            self.assertTrue(all(
                abs(sum(anchor[layout.block_slice(index)]) - 1.0) <= 1e-12
                for index in range(4)
            ))

    def test_default_retains_additive_anchor_family(self):
        layout = PSTSelectorLayout(((-1, 0, 1), (-1, 0, 1)))

        anchors = factorized_perspective_anchors(layout, 0.9)

        self.assertEqual(len(anchors), 1 + 2 * 3)

    def test_interaction_order_is_strictly_validated(self):
        layout = PSTSelectorLayout(((-1, 0, 1), (-1, 0, 1)))

        for invalid in (True, 0, -1, 3):
            with self.subTest(invalid=invalid):
                with self.assertRaisesRegex(ValueError, "interaction order"):
                    factorized_perspective_anchors(
                        layout,
                        0.9,
                        max_interaction_order=invalid,
                    )


if __name__ == "__main__":
    unittest.main()
