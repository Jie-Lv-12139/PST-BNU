import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = (
    ROOT
    / "results/experiments/case30_13tap_spatial_sensitivity_ac_funnel_v1.json"
)
EXPECTED_SHA256 = (
    "376806452a94aba9ff9cd2603e2ffbc59e59e4a99b6c6db41cc71899f3353efc"
)


class Case30SpatialSensitivityACFunnelArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload = json.loads(ARTIFACT.read_text(encoding="utf-8"))

    def test_hash_locked_go_authorizes_only_m_preflight(self):
        self.assertEqual(
            hashlib.sha256(ARTIFACT.read_bytes()).hexdigest(),
            EXPECTED_SHA256,
        )
        self.assertEqual(
            self.payload["screen_result"], "GO_M_PREFLIGHT_PREREGISTRATION"
        )
        self.assertEqual(
            self.payload["status"], "TRAINING_AC_ONLY_NOT_M_CLOSURE"
        )
        self.assertEqual(
            self.payload["claim_scope"],
            "ADAPTIVE_SPATIAL_CASE_DESIGN_TRAINING_ONLY",
        )

    def test_sensitivity_selects_bus_two_without_manual_override(self):
        funnel = self.payload["ac_funnel"]
        self.assertEqual(funnel["worker_failure_count"], 0)
        self.assertEqual(funnel["load_bus_count"], 21)
        self.assertEqual(funnel["selected_recipient_bus_id"], 2)
        slopes = [
            row["contrast_directional_slope_per_mw"]
            for row in funnel["sensitivity_rows"]
        ]
        self.assertEqual(slopes, sorted(slopes))
        self.assertLess(slopes[0], slopes[1])

    def test_selected_transfer_has_material_far_over_inner_margin(self):
        selected = self.payload["ac_funnel"]["selected_probe"]
        self.assertTrue(selected["ac_gate_pass"])
        self.assertEqual(selected["recipient_bus_id"], 2)
        self.assertEqual(selected["total_load_share"], 0.2)
        self.assertEqual(
            selected["factor_record"]["factor_sha256"],
            "0b129086069d6be29fde85b33a4a0becf05e1bd97d39870b5c684d3be227385e",
        )
        self.assertEqual(selected["best_far_row"]["tap_vector"], [4, 0])
        self.assertEqual(selected["best_inner_row"]["tap_vector"], [3, 1])
        self.assertGreater(selected["zero_to_far_improvement"], 0.20)
        self.assertGreater(selected["far_over_inner_margin"], 0.04)
        self.assertGreater(
            selected["mechanism"]["maximum_top_branch_flow_change_mva"],
            60.0,
        )
        funnel = self.payload["ac_funnel"]
        self.assertEqual(funnel["distinct_probe_tap_count"], 45)
        self.assertEqual(funnel["analytical_cartesian_count"], 169)


if __name__ == "__main__":
    unittest.main()
