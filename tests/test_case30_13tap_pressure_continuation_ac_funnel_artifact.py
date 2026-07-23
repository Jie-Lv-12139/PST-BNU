import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = (
    ROOT
    / "results/experiments/case30_13tap_pressure_continuation_ac_funnel_v1.json"
)
EXPECTED_SHA256 = (
    "11f7234adf6526819b44d3ce397089ed05c65e73c91bb4a7effeb8cfee04f6e3"
)


class Case30PressureContinuationACFunnelArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload = json.loads(ARTIFACT.read_text(encoding="utf-8"))

    def test_hash_locked_no_go_does_not_authorize_m(self):
        self.assertEqual(
            hashlib.sha256(ARTIFACT.read_bytes()).hexdigest(),
            EXPECTED_SHA256,
        )
        self.assertEqual(self.payload["screen_result"], "NO_GO")
        self.assertEqual(
            self.payload["status"], "TRAINING_AC_ONLY_NOT_M_CLOSURE"
        )
        self.assertIsNone(self.payload["selected_training_pressure"])
        self.assertIsNone(self.payload["selected_formal_input"])

    def test_all_zero_taps_are_physical_and_execution_is_clean(self):
        screen = self.payload["ac_screen"]
        self.assertEqual(screen["worker_failure_count"], 0)
        self.assertEqual(screen["distinct_probe_tap_count"], 45)
        self.assertEqual(screen["analytical_cartesian_count"], 169)
        self.assertEqual(len(screen["short_zero_rows"]), 4)
        self.assertTrue(
            all(
                row["physical_status"] == "PASS"
                and row["tap_vector"] == [0, 0]
                for row in screen["short_zero_rows"]
            )
        )

    def test_profile_a_ray_preserves_benefit_but_does_not_move_optimum_far(self):
        rows = self.payload["ac_screen"]["short_candidates"]
        self.assertEqual([row["alpha"] for row in rows], [1.2, 1.4, 1.6, 1.8])
        for row in rows:
            self.assertEqual(row["short_far_row"]["tap_vector"], [4, -1])
            self.assertEqual(row["short_inner_row"]["tap_vector"], [3, 1])
            self.assertGreater(row["short_zero_to_far_improvement"], 0.18)
            self.assertLess(row["short_far_over_inner_margin"], 0.0)
        margins = [row["short_far_over_inner_margin"] for row in rows]
        self.assertEqual(margins, sorted(margins, reverse=True))
        self.assertTrue(
            all(not row["ac_gate_pass"] for row in self.payload["ac_screen"]["confirmed_candidates"])
        )


if __name__ == "__main__":
    unittest.main()
