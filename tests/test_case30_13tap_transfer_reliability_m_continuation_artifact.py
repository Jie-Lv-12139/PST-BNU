import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = ROOT / "results/experiments/case30_13tap_transfer_reliability_m_continuation_v1.json"
EXPECTED_SHA256 = "de1ba2f21cd0febf09060052b7e16553db85bb7dcdc3dfb5898a98481fceb400"


class Case30TransferReliabilityMContinuationArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload = json.loads(ARTIFACT.read_text(encoding="utf-8"))

    def test_hash_locked_no_go_keeps_formal_closed(self):
        self.assertEqual(hashlib.sha256(ARTIFACT.read_bytes()).hexdigest(), EXPECTED_SHA256)
        self.assertEqual(self.payload["screen_result"], "NO_GO")
        self.assertEqual(self.payload["status"], "TRAINING_M_CONTINUATION_NOT_FORMAL_CLOSURE")
        self.assertIsNone(self.payload["selected_formal_input"])

    def test_core_theory_far_tap_gap_ac_and_nonenumeration_pass(self):
        row = self.payload["benchmark"]["rows"][0]
        checks = self.payload["scientific_checks"]
        self.assertEqual(row["tap_vector"], [4, 0])
        self.assertLess(row["gap_percent"], 1.0)
        self.assertEqual(row["strict_luo_status"], "PASS")
        self.assertEqual(row["integrated_kocuk_luo_status"], "PASS")
        self.assertLessEqual(row["full_oracle_and_reference_tap_fraction"], 0.5)
        self.assertEqual(row["master_model_build_count"], 1)
        self.assertEqual(row["perspective_obbt_workers_effective"], 4)
        self.assertEqual(checks["selected_tap_original_ac"], "PASS")
        self.assertEqual(checks["zero_tap_original_ac"], "PASS")
        self.assertGreater(checks["zero_to_selected_ac_improvement"], 0.21)
        self.assertTrue(checks["benefit_exceeds_certified_gap"])

    def test_partial_is_reference_reliability_plus_ac_audit_gap(self):
        row = self.payload["benchmark"]["rows"][0]
        families = row["cuts_by_family"]
        self.assertEqual(row["status"], "PARTIAL")
        self.assertEqual(families["partition_reference_round"], 6)
        self.assertEqual(families["partition_reference_failure"], 1)
        self.assertEqual(families["partition_reference_selection_failure"], 2)
        self.assertEqual(families.get("leaf_parametric_time_limit", 0), 0)
        selected = self.payload["post_m_ac_audit"]["selected_tap"]
        self.assertEqual(selected["physical_status"], "PASS")
        self.assertGreater(selected["relative_gap"], 0.02)


if __name__ == "__main__":
    unittest.main()
