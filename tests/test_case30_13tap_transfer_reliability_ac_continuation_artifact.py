import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = (
    ROOT
    / "results/experiments/case30_13tap_transfer_reliability_ac_continuation_v1.json"
)
EXPECTED_SHA256 = (
    "ab912617e11047308601cfd1db2212605ccec818910a1f1e97d48e8d1f18da89"
)


class Case30TransferReliabilityACContinuationArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload = json.loads(ARTIFACT.read_text(encoding="utf-8"))

    def test_hash_locked_go_selects_fifteen_percent(self):
        self.assertEqual(
            hashlib.sha256(ARTIFACT.read_bytes()).hexdigest(),
            EXPECTED_SHA256,
        )
        self.assertEqual(
            self.payload["screen_result"],
            "GO_M_CONTINUATION_PREREGISTRATION",
        )
        self.assertEqual(self.payload["selected_training_share"], 0.15)
        self.assertEqual(self.payload["ac_probe"]["worker_failure_count"], 0)

    def test_ten_percent_fails_margin_while_fifteen_percent_passes(self):
        rows = {
            row["total_load_share"]: row
            for row in self.payload["ac_probe"]["confirmed_rows"]
        }
        self.assertFalse(rows[0.1]["ac_gate_pass"])
        self.assertLess(rows[0.1]["far_over_inner_margin"], 0.02)
        selected = rows[0.15]
        self.assertTrue(selected["ac_gate_pass"])
        self.assertEqual(selected["confirmed_far_row"]["tap_vector"], [4, 0])
        self.assertEqual(selected["confirmed_inner_row"]["tap_vector"], [3, 1])
        self.assertGreater(selected["far_over_inner_margin"], 0.03)
        self.assertGreater(selected["zero_to_far_improvement"], 0.21)
        self.assertGreater(
            selected["mechanism"]["maximum_top_branch_flow_change_mva"],
            60.0,
        )

    def test_formal_input_is_fixed_but_not_executed(self):
        formal = self.payload["selected_formal_input"]
        self.assertEqual(formal["training_total_load_share"], 0.15)
        self.assertEqual(
            formal["training_factor_sha256"],
            "2d66e6e203ef4103b63c161e2acc352c2706f7a19190e86e84b729ac9a3ebee6",
        )
        self.assertEqual(
            formal["formal_factor_sha256"],
            "e5ec3634072677d4b8c5aa0bc25918df753a9245eeb0fb35e62516eff163c95e",
        )
        self.assertEqual(formal["status"], "FIXED_INPUT_NOT_EXECUTED")


if __name__ == "__main__":
    unittest.main()
