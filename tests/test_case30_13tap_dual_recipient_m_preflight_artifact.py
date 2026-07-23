import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = (
    ROOT / "results/experiments/case30_13tap_dual_recipient_m_preflight_v1.json"
)


class Case30DualRecipientMPreflightArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload = json.loads(ARTIFACT.read_text(encoding="utf-8"))
        cls.row = cls.payload["benchmark"]["rows"][0]

    def test_result_is_no_go_and_releases_no_formal_input(self):
        self.assertEqual(
            self.payload["status"],
            "TRAINING_M_PREFLIGHT_NOT_FORMAL_CLOSURE",
        )
        self.assertEqual(self.payload["screen_result"], "NO_GO")
        self.assertIsNone(self.payload["selected_formal_input"])
        self.assertEqual(self.row["status"], "PARTIAL")

    def test_far_materiality_and_core_theory_pass(self):
        self.assertEqual(self.row["tap_vector"], [4, 0])
        self.assertLessEqual(self.row["gap_percent"], 2.0)
        self.assertEqual(self.row["strict_luo_status"], "PASS")
        self.assertEqual(self.row["integrated_kocuk_luo_status"], "PASS")
        self.assertEqual(self.row["missing_dual_leaves"], 0)
        checks = self.payload["scientific_checks"]
        self.assertGreaterEqual(checks["zero_to_selected_ac_improvement"], 0.05)
        self.assertGreaterEqual(checks["benefit_to_certified_gap_ratio"], 5.0)
        self.assertEqual(checks["zero_tap_original_ac"], "PASS")
        self.assertEqual(checks["selected_tap_original_ac"], "PASS")

    def test_reference_failures_are_the_explicit_blocker(self):
        diagnostics = self.payload["diagnostics"]
        self.assertEqual(diagnostics["partition_reference_rounds"], 6)
        self.assertEqual(diagnostics["partition_reference_failures"], 2)
        self.assertEqual(
            diagnostics["partition_reference_selection_failures"],
            2,
        )
        self.assertEqual(
            self.row["cuts_by_family"]["partition_reference_selection_fallback"],
            1,
        )
        self.assertEqual(diagnostics["leaf_parametric_time_limits"], 0)
        self.assertLessEqual(diagnostics["combined_access_fraction"], 0.5)


if __name__ == "__main__":
    unittest.main()
