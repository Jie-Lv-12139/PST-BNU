import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = (
    ROOT
    / "results/experiments/case30_13tap_single_recipient_formal_backup_v1.json"
)


class Case30SingleRecipientFormalBackupArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = json.loads(ARTIFACT.read_text(encoding="utf-8"))

    def test_result_is_partial_no_go_and_not_formal_closure(self):
        self.assertEqual(
            self.raw["status"],
            "PARTIAL_FORMAL_M_NO_GO_EARLY_STOP",
        )
        self.assertEqual(self.raw["screen_result"], "NO_GO")
        gates = self.raw["scientific_gate_audit"]
        self.assertEqual(gates["formal_closure"], "FAIL")
        self.assertEqual(gates["final_spatial_certificate"], "NOT_RUN")
        self.assertEqual(gates["zero_and_selected_original_ac"], "NOT_RUN")

    def test_irreversible_reference_blocker_is_exact(self):
        progress = self.raw["latest_completed_progress"]
        self.assertEqual(progress["partition_reference_failure_count"], 1)
        self.assertEqual(
            progress["partition_reference_selection_failure_count"],
            2,
        )
        self.assertEqual(progress["missing_dual_leaf_count"], 0)
        self.assertEqual(
            self.raw["execution"]["stop_type"],
            "REGISTERED_HARD_GATE_BECAME_IRREVERSIBLY_UNATTAINABLE",
        )
        self.assertEqual(
            self.raw["reproduced_blocker"]["classification"],
            "REPRODUCED_CAMPAIGN_BLOCKER",
        )

    def test_far_tap_is_not_misrepresented_as_certificate(self):
        progress = self.raw["latest_completed_progress"]
        self.assertEqual(progress["incumbent_tap_vector"], [5, -6])
        self.assertGreaterEqual(
            max(abs(value) for value in progress["incumbent_tap_vector"]),
            4,
        )
        self.assertEqual(
            self.raw["scientific_gate_audit"]["far_tap_observed"],
            "PASS_DIAGNOSTIC_ONLY",
        )
        self.assertFalse(
            self.raw["information_firewall"]["train_artifact_read_by_formal_master"]
        )
        self.assertFalse(
            self.raw["information_firewall"]["cartesian_truth_materialized"]
        )


if __name__ == "__main__":
    unittest.main()
