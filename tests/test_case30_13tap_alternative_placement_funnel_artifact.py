import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = (
    ROOT
    / "results/experiments/case30_13tap_alternative_placement_funnel_v1.json"
)
EXPECTED_SHA256 = (
    "ad78a5c14c744b84b5fda6ad25ee9e456386ee00cc797f56b21514bd1c79b031"
)


class Case30AlternativePlacementFunnelArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload = json.loads(ARTIFACT.read_text(encoding="utf-8"))

    def test_artifact_is_hash_locked_and_honestly_no_go(self):
        self.assertEqual(
            hashlib.sha256(ARTIFACT.read_bytes()).hexdigest(),
            EXPECTED_SHA256,
        )
        self.assertEqual(self.payload["screen_result"], "NO_GO")
        self.assertEqual(self.payload["status"], "TRAINING_ONLY_NOT_FORMAL_CLOSURE")
        self.assertIsNone(self.payload["selected_formal_input"])
        self.assertEqual(self.payload["reference_preflight_pass_count"], 0)

    def test_three_pairs_pass_the_original_ac_mechanism_gate(self):
        self.assertEqual(self.payload["ac_confirmed_pass_count"], 3)
        self.assertEqual(self.payload["ac_screen"]["worker_failure_count"], 0)
        passing = [
            row
            for row in self.payload["ac_screen"]["confirmed_candidates"]
            if row["ac_gate_pass"]
        ]
        self.assertEqual(
            [row["pst_branch_indices"] for row in passing],
            [[0, 2], [0, 4], [0, 5]],
        )
        for row in passing:
            self.assertEqual(row["confirmed_far_row"]["tap_vector"], [4, 0])
            self.assertGreater(row["confirmed_relative_improvement"], 0.18)
            self.assertGreater(
                row["mechanism"]["cheap_bus1_generation_change_mw"], 50.0
            )
            self.assertLess(
                row["mechanism"]["expensive_bus2_generation_change_mw"], -45.0
            )
            self.assertGreater(
                row["mechanism"]["maximum_top_branch_flow_change_mva"], 60.0
            )

    def test_two_preflights_isolate_complementary_failures(self):
        first, second = self.payload["reference_preflights"]
        self.assertEqual(first["pst_branch_indices"], [0, 2])
        self.assertEqual(first["diagnostics"]["partition_reference_rounds"], 6)
        self.assertEqual(first["diagnostics"]["partition_reference_failures"], 0)
        self.assertEqual(first["diagnostics"]["leaf_parametric_time_limits"], 1)
        self.assertEqual(
            first["benchmark"]["rows"][0]["strict_luo_status"], "PARTIAL"
        )

        self.assertEqual(second["pst_branch_indices"], [0, 4])
        self.assertEqual(second["diagnostics"]["partition_reference_rounds"], 6)
        self.assertEqual(second["diagnostics"]["partition_reference_failures"], 1)
        self.assertEqual(second["diagnostics"]["leaf_parametric_time_limits"], 0)
        self.assertEqual(
            second["benchmark"]["rows"][0]["strict_luo_status"], "PASS"
        )
        self.assertEqual(
            second["benchmark"]["rows"][0]["integrated_kocuk_luo_status"],
            "PASS",
        )
        for row in (first, second):
            self.assertFalse(row["preflight_gate_pass"])
            self.assertGreater(row["diagnostics"]["fractional_rows"], 0)
            self.assertLessEqual(
                row["diagnostics"]["combined_access_fraction"], 0.5
            )
            self.assertEqual(row["diagnostics"]["scenario_worker_failures"], 0)


if __name__ == "__main__":
    unittest.main()
