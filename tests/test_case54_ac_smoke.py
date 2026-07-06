import unittest
from pathlib import Path

from pst_decomp.case54 import load_case54
from pst_decomp.case54_ac import (
    Case54ACConfig,
    build_ybus,
    enumerate_case54_taps,
    optimize_case54_tap,
    solve_case54_fixed_tap,
)


DATA_DIR = Path("data/54_nodes")


class Case54ACSmokeTests(unittest.TestCase):
    def test_ybus_has_full_54_node_shape(self):
        case = load_case54(DATA_DIR)
        config = Case54ACConfig.smoke()

        ybus = build_ybus(case, config, tap=0)

        self.assertEqual(len(ybus), 54)
        self.assertTrue(all(len(row) == 54 for row in ybus))

    def test_fixed_tap_smoke_converges_with_small_residual(self):
        case = load_case54(DATA_DIR)
        config = Case54ACConfig.smoke()

        result = solve_case54_fixed_tap(case, config, tap=0)

        self.assertEqual(result.status, "converged")
        self.assertLess(result.max_residual, 1e-6)
        self.assertGreaterEqual(result.v_min, 0.90)
        self.assertLessEqual(result.v_max, 1.10)

    def test_tap_enumeration_and_optimization_are_consistent(self):
        case = load_case54(DATA_DIR)
        config = Case54ACConfig.smoke(tap_values=(-2, -1, 0, 1, 2))

        candidates = enumerate_case54_taps(case, config)
        expected = min(
            (item for item in candidates if item.status == "converged"),
            key=lambda item: (item.objective, item.tap),
        )
        result = optimize_case54_tap(case, config)

        self.assertEqual(len(candidates), 5)
        self.assertEqual(result.status, "optimal")
        self.assertEqual(result.best_tap, expected.tap)
        self.assertAlmostEqual(result.objective, expected.objective)


if __name__ == "__main__":
    unittest.main()
