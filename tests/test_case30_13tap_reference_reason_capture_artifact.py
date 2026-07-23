import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RESULT = (
    ROOT / "results/experiments/case30_13tap_reference_reason_capture_v1.json"
)
CHECKPOINT = (
    ROOT
    / "results/experiments/case30_13tap_reference_reason_capture_v1.checkpoint.json"
)
EXPECTED_RESULT_SHA256 = (
    "6899e8fc2047621a70f42048699e333a97eb57b48b43efe345985bfce64cb591"
)
EXPECTED_CHECKPOINT_SHA256 = (
    "754a04c358f3a41628b676aae60e06d8fc4f43c12db7ec66dd5a402e7ad1ee5a"
)


class Case30ReferenceReasonCaptureArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = json.loads(RESULT.read_text(encoding="utf-8"))

    def test_result_and_checkpoint_are_immutable(self):
        self.assertEqual(
            hashlib.sha256(RESULT.read_bytes()).hexdigest(),
            EXPECTED_RESULT_SHA256,
        )
        self.assertEqual(
            hashlib.sha256(CHECKPOINT.read_bytes()).hexdigest(),
            EXPECTED_CHECKPOINT_SHA256,
        )
        checkpoint = json.loads(CHECKPOINT.read_text(encoding="utf-8"))
        self.assertEqual(checkpoint["status"], "FINISHED")
        self.assertEqual(
            checkpoint["output_sha256"],
            EXPECTED_RESULT_SHA256,
        )

    def test_status_stays_incomplete_and_no_change_is_authorized(self):
        self.assertEqual(self.record["status"], "CAPTURE_INCOMPLETE")
        self.assertFalse(self.record["v5_authorized"])
        self.assertFalse(self.record["algorithm_change_authorized"])
        self.assertEqual(
            self.record["claim_scope"],
            "DEVELOPMENT_REASON_CAPTURE_ONLY",
        )

    def test_raw_result_captures_two_rounds_and_exact_v4_reasons(self):
        result = self.record["result"]
        self.assertEqual(result["partition_reference_round_count"], 2)
        self.assertEqual(result["partition_reference_failure_count"], 1)
        self.assertEqual(
            result["partition_reference_selection_failure_count"],
            2,
        )
        self.assertEqual(
            result["partition_reference_failure_reasons"],
            [
                "incomplete_reference_family:current_master",
                "incomplete_reference_family:product_simplex_core",
            ],
        )
        self.assertEqual(
            result["partition_reference_selection_failure_reasons"],
            [
                "current_master:scaling_min_linf_not_solved",
                "product_simplex_core:scaling_min_linf_not_solved",
            ],
        )
        self.assertEqual(result["missing_dual_leaf_count"], 0)
        self.assertEqual(result["missing_dual_row_count"], 0)
        self.assertEqual(result["strict_luo_status"], "PASS")
        self.assertEqual(result["integrated_kocuk_luo_status"], "PASS")

    def test_far_partial_row_is_not_a_closure(self):
        result = self.record["result"]
        self.assertEqual(result["status"], "PARTIAL")
        self.assertEqual(result["best_tap_vector"], [5, -6])
        self.assertAlmostEqual(result["relative_gap"], 0.18871332955711825)
        self.assertEqual(result["termination_reason"], "iteration_limit")
        self.assertFalse(result["active_path_materialized_tap_vectors"])
        self.assertFalse(result["active_path_uses_exhaustive_truth"])


if __name__ == "__main__":
    unittest.main()
