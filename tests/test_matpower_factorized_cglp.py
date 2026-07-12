import itertools
import unittest

from scipy.optimize import linprog

from pst_decomp.matpower_cglp import (
    fixed_product_selector_region,
    fixed_selector_region,
    one_hot_region,
    product_selector_complement_region,
    product_simplex_region,
    selector_complement_region,
)


def _cartesian_pure_points(block_sizes):
    starts = tuple(sum(block_sizes[:index]) for index in range(len(block_sizes)))
    selected_index_sets = (
        tuple(start + local for start, local in zip(starts, local_indices))
        for local_indices in itertools.product(
            *(range(block_size) for block_size in block_sizes)
        )
    )
    return tuple(
        tuple(int(index in selected_indices) for index in range(sum(block_sizes)))
        for selected_indices in selected_index_sets
    )


class FactorizedCGLPRegionTests(unittest.TestCase):
    def test_product_simplex_uses_two_rows_per_heterogeneous_block(self):
        region = product_simplex_region((3, 4))

        self.assertEqual(
            region.f_matrix,
            (
                (1.0, 1.0, 1.0, 0.0, 0.0, 0.0, 0.0),
                (-1.0, -1.0, -1.0, 0.0, 0.0, 0.0, 0.0),
                (0.0, 0.0, 0.0, 1.0, 1.0, 1.0, 1.0),
                (0.0, 0.0, 0.0, -1.0, -1.0, -1.0, -1.0),
            ),
        )
        self.assertEqual(region.a_vector, (1.0, -1.0, 1.0, -1.0))
        self.assertTrue(
            region.contains((0.2, 0.3, 0.5, 0.1, 0.2, 0.3, 0.4))
        )

    def test_product_simplex_rejects_invalid_block_sums(self):
        region = product_simplex_region((3, 4))

        self.assertFalse(
            region.contains((0.2, 0.3, 0.4, 0.1, 0.2, 0.3, 0.4))
        )
        self.assertFalse(
            region.contains((0.2, 0.3, 0.5, 0.4, 0.4, 0.3, 0.2))
        )

    def test_fixed_and_complement_regions_partition_cartesian_pure_points(self):
        block_sizes = (3, 4)
        selected_indices = (1, 5)
        selected_point = (0, 1, 0, 0, 0, 1, 0)
        fixed = fixed_product_selector_region(block_sizes, selected_indices)
        complement = product_selector_complement_region(
            block_sizes,
            selected_indices,
        )

        self.assertEqual(
            complement.f_matrix[-1],
            (0.0, -1.0, 0.0, 0.0, 0.0, -1.0, 0.0),
        )
        self.assertEqual(complement.a_vector[-1], -1.0)
        self.assertEqual(
            complement.row_count,
            product_simplex_region(block_sizes).row_count + 1,
        )
        for point in _cartesian_pure_points(block_sizes):
            with self.subTest(point=point):
                is_selected = point == selected_point
                self.assertEqual(fixed.contains(point), is_selected)
                self.assertEqual(complement.contains(point), not is_selected)

    def test_regions_reject_invalid_block_sizes(self):
        invalid_block_sizes = ((), (0,), (-1,), (2, 0), (2.5,), (True,))

        for block_sizes in invalid_block_sizes:
            with self.subTest(block_sizes=block_sizes):
                with self.assertRaises(ValueError):
                    product_simplex_region(block_sizes)
                with self.assertRaises(ValueError):
                    fixed_product_selector_region(block_sizes, (0,))
                with self.assertRaises(ValueError):
                    product_selector_complement_region(block_sizes, (0,))

    def test_regions_reject_invalid_selected_indices(self):
        invalid_selections = (
            ((), "exactly one"),
            ((1,), "exactly one"),
            ((1, 4, 5), "exactly one"),
            ((1, 1), "unique"),
            ((3, 1), "block"),
            ((-1, 4), "block"),
            ((1, 7), "block"),
            ((1, 4.0), "integers"),
            ((True, 4), "integers"),
        )

        for selected_indices, message in invalid_selections:
            for builder in (
                fixed_product_selector_region,
                product_selector_complement_region,
            ):
                with self.subTest(
                    selected_indices=selected_indices,
                    builder=builder.__name__,
                ):
                    with self.assertRaisesRegex(ValueError, message):
                        builder((3, 4), selected_indices)

    def test_one_block_apis_remain_compatible_wrappers(self):
        self.assertEqual(one_hot_region(3), product_simplex_region((3,)))
        self.assertEqual(
            fixed_selector_region(3, 1),
            fixed_product_selector_region((3,), (1,)),
        )
        self.assertEqual(
            selector_complement_region(3, 1),
            product_selector_complement_region((3,), (1,)),
        )

        with self.assertRaisesRegex(
            ValueError,
            "one-hot region width must be positive",
        ):
            one_hot_region(0)
        for builder in (fixed_selector_region, selector_complement_region):
            with self.subTest(builder=builder.__name__):
                with self.assertRaisesRegex(
                    ValueError,
                    "selected index is outside the one-hot region",
                ):
                    builder(3, 3)

    def test_complement_support_matches_nonselected_pure_point_hull(self):
        block_sizes = (3, 2)
        selected_indices = (1, 4)
        selected_point = (0, 1, 0, 0, 1)
        region = product_selector_complement_region(
            block_sizes,
            selected_indices,
        )
        pure_points = tuple(
            point
            for point in _cartesian_pure_points(block_sizes)
            if point != selected_point
        )
        directions = (
            (0.0, 1.0, 0.0, 0.0, 1.0),
            (2.0, -1.0, 0.5, 3.0, -2.0),
            (-2.0, 4.0, 1.0, -1.0, 3.0),
            (1.0, 1.0, 1.0, 1.0, 1.0),
            (-1.0, -2.0, -3.0, -4.0, -5.0),
            (0.25, 2.5, -1.5, 3.25, 1.75),
            (7.0, 6.0, 5.0, -2.0, 4.0),
            (-3.0, 0.0, 2.0, 5.0, 1.0),
        )

        for direction in directions:
            with self.subTest(direction=direction):
                continuous_support = self._continuous_support(region, direction)
                hull_support = max(
                    sum(
                        coefficient * value
                        for coefficient, value in zip(direction, point)
                    )
                    for point in pure_points
                )
                self.assertAlmostEqual(continuous_support, hull_support, places=9)

    def _continuous_support(self, region, direction):
        result = linprog(
            c=tuple(-value for value in direction),
            A_ub=tuple(
                tuple(-coefficient for coefficient in row)
                for row in region.f_matrix
            ),
            b_ub=tuple(-value for value in region.a_vector),
            bounds=tuple((0.0, 1.0) for _ in direction),
            method="highs",
        )
        self.assertTrue(result.success, msg=result.message)
        return float(-result.fun)


if __name__ == "__main__":
    unittest.main()
