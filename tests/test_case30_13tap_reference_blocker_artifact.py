import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RESULT = (
    ROOT / "results/experiments/case30_13tap_reference_blocker_current_v1.json"
)
CHECKPOINT = (
    ROOT
    / "results/experiments/case30_13tap_reference_blocker_current_v1.checkpoint.json"
)
EXPECTED_RESULT_SHA256 = (
    "ec408fcaf3356daf2a550690ce84bba4ecdb7ba4f267afc9e4abce76f6b94fc9"
)
EXPECTED_CHECKPOINT_SHA256 = (
    "a2231c3533f7c68f9d37c53dd98d540126b7a9ec900e75004b71453cc5dd9912"
)


class Case30ReferenceBlockerArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = json.loads(RESULT.read_text(encoding="utf-8"))

    def test_result_and_terminal_checkpoint_are_immutable(self):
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

    def test_arm_falsifies_registered_hypothesis_and_closes_v5_gate(self):
        self.assertEqual(
            self.record["status"],
            "HYPOTHESIS_FALSIFIED_OR_DIFFERENT_FAILURE",
        )
        self.assertFalse(self.record["v5_counterfactual_authorized"])
        self.assertEqual(
            self.record["claim_scope"],
            "DEVELOPMENT_DIAGNOSTIC_ONLY_NOT_FORMAL_EVIDENCE",
        )
        result = self.record["result"]
        self.assertEqual(result["partition_reference_failure_count"], 0)
        self.assertEqual(
            result["partition_reference_selection_failure_count"],
            0,
        )
        self.assertEqual(
            result["partition_reference_selection_fallback_count"],
            0,
        )
        self.assertEqual(result["missing_dual_leaf_count"], 0)
        self.assertEqual(result["missing_dual_row_count"], 0)

    def test_partial_far_incumbent_is_not_misreported_as_closure(self):
        result = self.record["result"]
        self.assertEqual(result["status"], "PARTIAL")
        self.assertEqual(result["termination_reason"], "iteration_limit")
        self.assertEqual(result["best_tap_vector"], [5, -6])
        self.assertAlmostEqual(result["relative_gap"], 0.18871332955711825)
        self.assertEqual(result["strict_luo_status"], "PASS")
        self.assertEqual(result["integrated_kocuk_luo_status"], "PASS")
        self.assertFalse(result["active_path_materialized_tap_vectors"])
        self.assertFalse(result["active_path_uses_exhaustive_truth"])
        self.assertEqual(result["master_iteration_count"], 2)
        self.assertEqual(result["partition_reference_round_count"], 1)


if __name__ == "__main__":
    unittest.main()
