import itertools
import unittest

import numpy as np
from scipy.optimize import linprog

from pst_decomp.matpower_cglp import (
    fixed_product_selector_region,
    fixed_selector_region,
    one_hot_region,
    product_selector_complement_region,
    product_simplex_region,
    selector_complement_region,
    solve_matpower_local_cglp,
)
from pst_decomp.luo_mehrotra_decomposition import (
    FirstStageRegion,
    ScenarioNodeCut,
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

    def test_integer_like_values_work_for_product_and_one_block_builders(self):
        block_sizes = (np.int64(2), np.int64(3))
        selected_indices = (np.int64(1), np.int64(4))

        self.assertEqual(
            product_simplex_region(block_sizes),
            product_simplex_region((2, 3)),
        )
        self.assertEqual(
            fixed_product_selector_region(block_sizes, selected_indices),
            fixed_product_selector_region((2, 3), (1, 4)),
        )
        self.assertEqual(
            product_selector_complement_region(block_sizes, selected_indices),
            product_selector_complement_region((2, 3), (1, 4)),
        )
        self.assertEqual(one_hot_region(np.int64(3)), one_hot_region(3))
        self.assertEqual(
            fixed_selector_region(np.int64(3), np.int64(1)),
            fixed_selector_region(3, 1),
        )
        self.assertEqual(
            selector_complement_region(np.int64(3), np.int64(1)),
            selector_complement_region(3, 1),
        )

        with self.assertRaises(ValueError):
            one_hot_region(True)
        for builder in (fixed_selector_region, selector_complement_region):
            with self.subTest(builder=builder.__name__):
                with self.assertRaises(ValueError):
                    builder(3, True)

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

    def test_two_block_local_cglp_cut_is_valid_at_every_pure_point(self):
        block_sizes = (2, 2)
        selected_indices = (1, 2)
        y_current = (0, 1, 1, 0)
        node_cuts = (
            ScenarioNodeCut(
                "selected",
                (0.5, -0.25, 1.0, -0.5),
                6.0,
            ),
            ScenarioNodeCut(
                "complement",
                (1.5, -0.5, 0.75, -1.25),
                4.0,
            ),
        )
        node_regions = (
            fixed_product_selector_region(block_sizes, selected_indices),
            product_selector_complement_region(block_sizes, selected_indices),
        )

        result = solve_matpower_local_cglp(
            scenario="two_block",
            y_current=y_current,
            node_cuts=node_cuts,
            node_regions=node_regions,
        )

        self.assertLessEqual(result.max_certificate_residual, 1e-7)
        self.assertAlmostEqual(
            result.scenario_cut.value(y_current),
            node_cuts[0].value(y_current),
            places=7,
        )
        for point in _cartesian_pure_points(block_sizes):
            with self.subTest(point=point):
                applicable_bounds = tuple(
                    node_cut.value(point)
                    for node_cut, region in zip(node_cuts, node_regions)
                    if region.contains(point)
                )
                self.assertEqual(len(applicable_bounds), 1)
                self.assertLessEqual(
                    result.scenario_cut.value(point),
                    applicable_bounds[0] + 1e-7,
                )

    def test_leaf_feasibility_region_can_exclude_an_infeasible_anchor_leaf(self):
        block_sizes = (2, 2)
        base = product_simplex_region(block_sizes)
        y_current = (0, 1, 1, 0)
        # g(y) = y_1 + y_2 - 1.5 is positive only at y_current among
        # the four pure points.  A physically feasible point in this leaf
        # must satisfy g(y) <= 0, represented as F y >= a below.
        screened = FirstStageRegion(
            base.f_matrix + ((0.0, -1.0, -1.0, 0.0),),
            base.a_vector + (-1.5,),
        )
        node_cuts = (
            ScenarioNodeCut("source_infeasible_leaf", (0.0,) * 4, 0.0),
            ScenarioNodeCut("covering_leaf", (0.0,) * 4, 10.0),
        )
        node_regions = (screened, base)

        result = solve_matpower_local_cglp(
            scenario="leaf_feasibility_screen",
            y_current=y_current,
            node_cuts=node_cuts,
            node_regions=node_regions,
        )

        self.assertFalse(screened.contains(y_current))
        self.assertAlmostEqual(
            result.scenario_cut.value(y_current),
            node_cuts[1].value(y_current),
            places=7,
        )
        self.assertLessEqual(result.max_certificate_residual, 1e-7)
        for point in _cartesian_pure_points(block_sizes):
            applicable_bounds = tuple(
                node_cut.value(point)
                for node_cut, region in zip(node_cuts, node_regions)
                if region.contains(point)
            )
            with self.subTest(point=point):
                self.assertTrue(applicable_bounds)
                self.assertLessEqual(
                    result.scenario_cut.value(point),
                    min(applicable_bounds) + 1e-7,
                )

    def test_local_cglp_rejects_a_current_point_outside_all_leaf_regions(self):
        block_sizes = (2, 2)
        selected = (0, 2)
        current = (0, 1, 0, 1)
        region = fixed_product_selector_region(block_sizes, selected)

        with self.assertRaisesRegex(
            ValueError,
            "outside every CGLP leaf region",
        ):
            solve_matpower_local_cglp(
                scenario="missing_cover",
                y_current=current,
                node_cuts=(
                    ScenarioNodeCut("only_leaf", (0.0,) * 4, 0.0),
                ),
                node_regions=(region,),
            )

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
