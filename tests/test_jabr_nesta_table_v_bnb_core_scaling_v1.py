import importlib.util
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RUNNER = (
    ROOT / "experiments/run_jabr_nesta_table_v_bnb_core_scaling_case_v1.py"
)


def _load_runner():
    spec = importlib.util.spec_from_file_location("jabr_core_scaling_case", RUNNER)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


class JabrTableVBNBCoreScalingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.runner = _load_runner()

    def test_returned_selectors_are_deduplicated_across_methods_and_cores(self):
        treatments = [
            {
                "method": "METHOD_M_JOINT_KOCUK_MISOCP_BNB_KERNEL",
                "result": {"selected_selector_tap": (1, 0, 1)},
            },
            {
                "method": "METHOD_M_JOINT_KOCUK_MISOCP_BNB_KERNEL",
                "result": {"selected_selector_tap": (1, 0, 1)},
            },
            {
                "method": "EXACT_JOINT_AC_MIQCP_BNB_KERNEL",
                "result": {"selector_tap": (0, 1, 1)},
            },
        ]
        self.assertEqual(
            self.runner._returned_selectors(treatments),
            ((0, 1, 1), (1, 0, 1)),
        )

    def test_speedup_is_suppressed_when_terminal_class_differs(self):
        method = "METHOD_M_JOINT_KOCUK_MISOCP_BNB_KERNEL"
        treatments = [
            {
                "method": method,
                "core_budget": core,
                "node_throughput_per_second": 1.0,
                "result": {
                    "status": status,
                    "wall_seconds": wall,
                    "node_count": 1.0,
                    "objective": 10.0,
                    "certified_best_bound": 9.0,
                    "relative_gap": 0.1,
                    "selected_selector_tap": (1, 0),
                },
            }
            for core, status, wall in (
                (1, "PASS_OPTIMAL_MISOCP", 10.0),
                (4, "PARTIAL_MISOCP_WITH_INCUMBENT", 5.0),
                (8, "PASS_OPTIMAL_MISOCP", 4.0),
            )
        ]
        registration = {
            "validity_gates": {
                "original_ac_max_balance_residual_mva": 1e-7,
                "original_ac_max_limit_violation": 1e-7,
            }
        }
        rows = self.runner._comparisons(treatments, {}, registration)
        by_core = {row["core_budget"]: row for row in rows}
        self.assertIsNone(by_core[4]["speedup_vs_core1_if_comparable"])
        self.assertAlmostEqual(
            by_core[8]["speedup_vs_core1_if_comparable"], 2.5
        )

    def test_original_ac_gate_uses_status_residual_and_limit(self):
        registration = {
            "validity_gates": {
                "original_ac_max_balance_residual_mva": 1e-7,
                "original_ac_max_limit_violation": 1e-7,
            }
        }
        valid = {
            "original_ac": {
                "status": "OPTIMAL",
                "max_power_balance_residual_mva": 1e-9,
                "max_limit_violation": 0.0,
            }
        }
        invalid = {
            "original_ac": {
                "status": "TIME_LIMIT_NO_SOLUTION",
                "max_power_balance_residual_mva": 0.0,
                "max_limit_violation": 0.0,
            }
        }
        self.assertTrue(self.runner._physical_ac(valid, registration))
        self.assertFalse(self.runner._physical_ac(invalid, registration))


if __name__ == "__main__":
    unittest.main()
