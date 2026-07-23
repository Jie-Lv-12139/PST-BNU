import hashlib
import json
import unittest
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RESULT = (
    ROOT
    / "results/experiments/"
    "case30_13tap_reference_lexicographic_v7_regression_v1.json"
)
CHECKPOINT = (
    ROOT
    / "results/experiments/"
    "case30_13tap_reference_lexicographic_v7_regression_v1.checkpoint.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Case30ReferenceLexicographicV7RegressionArtifactTests(
    unittest.TestCase
):
    @classmethod
    def setUpClass(cls):
        cls.record = json.loads(RESULT.read_text())

    def test_result_and_checkpoint_are_immutable(self):
        self.assertEqual(
            _sha256(RESULT),
            "65027b90ec6044f12aeac8e2c6f66e0ac90dfc7b8fd0c932c3cb709d8d48057d",
        )
        self.assertEqual(
            _sha256(CHECKPOINT),
            "30e997d028389a77b708366363866cf4f1482b5a6ad1cb1722f1470b39d7730c",
        )

    def test_all_four_v7_selections_are_certified_without_fallback(self):
        records = self.record["selection_records"]
        self.assertEqual(len(records), 4)
        self.assertEqual(
            Counter(record["reference_id"] for record in records),
            Counter(
                {
                    "current_master": 2,
                    "product_simplex_core": 2,
                }
            ),
        )
        for record in records:
            selection = record["selection"]
            self.assertEqual(selection["status"], "PASS")
            self.assertEqual(
                selection["selection_order"],
                "reference_dual_feasible",
            )
            self.assertEqual(
                selection["reference_first_solver_status"],
                "optimal",
            )
            self.assertEqual(
                selection["min_linf_solver_status"],
                "optimal",
            )
            self.assertIsNone(selection["failure_reason"])
            self.assertFalse(selection["secondary_objective_fallback"])
            self.assertFalse(selection["fallback_recovery_attempted"])
            self.assertLess(
                selection["reference_first_objective_gap"],
                1e-9,
            )
            self.assertLess(selection["selector_objective_gap"], 1e-9)
            self.assertLess(selection["stationarity_residual"], 1e-8)
            self.assertLess(selection["cone_residual"], 1e-8)

    def test_zero_defect_regression_gate_passes(self):
        self.assertEqual(
            self.record["status"],
            "V7_REFERENCE_REGRESSION_PASS",
        )
        self.assertTrue(
            self.record["formal_protocol_freeze_authorized"]
        )
        self.assertFalse(self.record["formal_run_authorized"])
        self.assertFalse(
            self.record["selection_observer_altered_solver_input"]
        )
        gate = self.record["regression_gate"]
        for key, value in gate.items():
            if key.startswith("observed_"):
                continue
            self.assertTrue(value, key)
        self.assertTrue(
            all(
                value == 0
                for value in gate["observed_zero_fields"].values()
            )
        )

    def test_underlying_m_row_remains_partial_not_closed(self):
        result = self.record["result"]
        self.assertEqual(result["status"], "PARTIAL")
        self.assertEqual(result["strict_luo_status"], "PASS")
        self.assertEqual(
            result["integrated_kocuk_luo_status"],
            "PASS",
        )
        self.assertEqual(result["best_tap_vector"], [5, -6])
        self.assertGreater(result["relative_gap"], 0.18)
        self.assertEqual(
            result["full_oracle_and_reference_distinct_tap_count"],
            5,
        )
        self.assertFalse(result["active_path_materialized_tap_vectors"])
        self.assertFalse(result["active_path_uses_exhaustive_truth"])
        self.assertFalse(self.record["case_closed"])
        self.assertFalse(self.record["project_complete"])


if __name__ == "__main__":
    unittest.main()
