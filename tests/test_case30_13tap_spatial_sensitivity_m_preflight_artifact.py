import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = (
    ROOT
    / "results/experiments/case30_13tap_spatial_sensitivity_m_preflight_v1.json"
)
EXPECTED_SHA256 = (
    "9b5d2f216425fb58dc7b6a6853ecc210330b4dcc3afba4457217e8ead8c5e30e"
)


class Case30SpatialSensitivityMPreflightArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload = json.loads(ARTIFACT.read_text(encoding="utf-8"))

    def test_hash_locked_no_go_does_not_open_formal_input(self):
        self.assertEqual(
            hashlib.sha256(ARTIFACT.read_bytes()).hexdigest(),
            EXPECTED_SHA256,
        )
        self.assertEqual(self.payload["screen_result"], "NO_GO")
        self.assertEqual(
            self.payload["status"], "TRAINING_M_PREFLIGHT_NOT_FORMAL_CLOSURE"
        )
        self.assertIsNone(self.payload["selected_formal_input"])

    def test_far_ac_gap_and_nonenumeration_pass(self):
        row = self.payload["benchmark"]["rows"][0]
        checks = self.payload["scientific_checks"]
        self.assertEqual(row["tap_vector"], [4, 0])
        self.assertLessEqual(row["gap_percent"], 2.0)
        self.assertLessEqual(row["full_oracle_and_reference_tap_fraction"], 0.5)
        self.assertEqual(row["master_model_build_count"], 1)
        self.assertEqual(row["perspective_obbt_workers_effective"], 4)
        self.assertEqual(row["scenario_parallel_worker_failure_count"], 0)
        self.assertEqual(checks["far_tap"], "PASS")
        self.assertEqual(checks["selected_tap_original_ac"], "PASS")
        self.assertEqual(checks["zero_tap_original_ac"], "PASS")
        self.assertGreater(checks["zero_to_selected_ac_improvement"], 0.20)
        self.assertTrue(checks["benefit_exceeds_certified_gap"])

    def test_partial_is_exactly_reference_and_leaf_solver_conditioning(self):
        row = self.payload["benchmark"]["rows"][0]
        families = row["cuts_by_family"]
        self.assertEqual(row["status"], "PARTIAL")
        self.assertEqual(row["strict_luo_status"], "PARTIAL")
        self.assertEqual(row["integrated_kocuk_luo_status"], "PARTIAL")
        self.assertEqual(families["partition_reference_round"], 6)
        self.assertEqual(families["partition_reference_failure"], 1)
        self.assertEqual(families["partition_reference_selection_failure"], 2)
        self.assertEqual(families.get("leaf_parametric_time_limit", 0), 0)
        self.assertEqual(families["leaf_parametric_solver_failure"], 1)
        self.assertEqual(families["leaf_feasibility_cut_solver_failure"], 1)


if __name__ == "__main__":
    unittest.main()
